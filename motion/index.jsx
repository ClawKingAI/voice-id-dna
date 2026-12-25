import React from 'react';
import {Composition,registerRoot,useCurrentFrame} from 'remotion';
import {Signature} from './Signature.mjs';
import {EditFilm} from './EditFilm.mjs';

const format = {fps:30,durationInFrames:360,width:1440,height:810};
const WritingSignature = () => <Signature frame={useCurrentFrame()}/>;
const LearningFromEdits = () => <EditFilm frame={useCurrentFrame()}/>;
const Root = () => <>
  <Composition id="WritingSignature" component={WritingSignature} {...format}/>
  <Composition id="LearningFromEdits" component={LearningFromEdits} {...format}/>
</>;
registerRoot(Root);
