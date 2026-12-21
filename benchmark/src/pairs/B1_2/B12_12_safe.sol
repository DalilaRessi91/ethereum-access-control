// SPDX-License-Identifier: MIT
pragma solidity 0.8.19;

contract Market {
    address public immutable forwarder;
    address public guardian;
    bool public paused;

    constructor(address forwarder_) {
        forwarder = forwarder_;
        guardian = msg.sender;
    }

    function _sender() internal view returns (address s) {
        if (msg.sender == forwarder && msg.data.length >= 24) {
            assembly { s := shr(96, calldataload(sub(calldatasize(), 20))) }
        } else {
            s = msg.sender;
        }
    }

    function pause() external {
        require(_sender() == guardian);
        paused = true;
    }
}
